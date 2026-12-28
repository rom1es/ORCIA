// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const BU_TECH_ID = "0195f430-0000-7000-8000-000000000001";
const SUB_BU_AI_ID = "0195f430-0000-7000-8000-000000000002";
const TEAM_RAG_ID = "0195f430-0000-7000-8000-000000000003";
const BU_FIN_ID = "0195f430-0000-7000-8000-000000000004";

function seedOrgHierarchyFixture(role: "PLATFORM_ADMIN" | "TEAM_LEAD" = "PLATFORM_ADMIN") {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: BU_TECH_ID,
          name: "Direction Tech",
          slug: "direction-tech",
          level: "BU",
          parentId: null,
          billingEnabled: true,
          leadUserIds: ["admin@orcia.test"],
          ontologyLeadUserIds: ["glossary@orcia.test"],
          memberUserIds: [],
        },
        {
          id: SUB_BU_AI_ID,
          name: "Pôle IA Appliquée",
          slug: "pole-ia",
          level: "BU",
          parentId: BU_TECH_ID,
          billingEnabled: true,
          leadUserIds: ["lead@orcia.test"],
          ontologyLeadUserIds: [],
          memberUserIds: [],
        },
        {
          id: TEAM_RAG_ID,
          name: "Équipe Agents RAG",
          slug: "equipe-rag",
          level: "TEAM",
          parentId: SUB_BU_AI_ID,
          billingEnabled: true,
          leadUserIds: ["lead@orcia.test"],
          memberUserIds: ["alice@orcia.test"],
        },
        {
          id: BU_FIN_ID,
          name: "Direction Finance",
          slug: "direction-finance",
          level: "BU",
          parentId: null,
          billingEnabled: true,
          leadUserIds: ["cfo@orcia.test"],
          ontologyLeadUserIds: [],
          memberUserIds: [],
        },
      ],
      workspaces: [],
    },
    role === "PLATFORM_ADMIN"
      ? { email: "admin@orcia.test", displayName: "Admin Orcia", roles: ["PLATFORM_ADMIN"] }
      : { email: "lead@orcia.test", displayName: "Team Lead", roles: ["TEAM_LEAD"] },
  );

  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "test-s43-token",
    email: role === "PLATFORM_ADMIN" ? "admin@orcia.test" : "lead@orcia.test",
    displayName: role === "PLATFORM_ADMIN" ? "Admin Orcia" : "Team Lead",
    roles: [role],
    activeHat: role,
  });
}

async function mountAt(initialPath: string, locale: "fr" | "en" = "fr") {
  const origFetch = globalThis.fetch;
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = typeof input === "string" ? input : (input as Request).url;
    if (url.includes("/api/v1/users/me/preferences") && (!init?.method || init.method === "GET")) {
      return new Response(
        JSON.stringify({
          theme: "light",
          locale,
          auto_open_contextual_help: false,
          notifications_enabled: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    return origFetch(input, init);
  });
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { ...view, router };
}

describe("S4.3 — Platform Organization Tabless Header, Ancestor Search & Icon-Action Cards", () => {
  beforeEach(() => {
    clearPlatformSetupStorage();
    resetVitestApiBackend();
    resetAuthSessionStore();
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    resetAuthSessionStore();
  });

  it("renders tabless OrciaIntegratedPageHeader without Glossary tab and keeps /organization?tab=glossary redirect", async () => {
    seedOrgHierarchyFixture("PLATFORM_ADMIN");
    const { router } = await mountAt("/organization", "fr");

    const header = await screen.findByTestId("organization-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(header.className).not.toContain("orcia-ds-integrated-page-header--with-tabs");
    expect(screen.queryByTestId("organization-domain-tabs")).toBeNull();
    expect(screen.queryByTestId("organization-tab-glossary")).toBeNull();
    expect(screen.queryByTestId("organization-glossary-tab-panel")).toBeNull();
    expect(within(header).getByTestId("organization-open-workspaces-btn")).toBeDefined();
    expect(within(header).getByTestId("open-invite-org-user-modal-btn")).toBeDefined();
    expect(within(header).getByTestId("open-create-org-unit-modal-btn")).toBeDefined();
    expect(document.querySelectorAll("h1")).toHaveLength(1);

    await router.navigate({ to: "/organization", search: { tab: "glossary" } });
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/glossary");
    });
    expect(await screen.findByTestId("platform-glossary-view")).toBeDefined();
  });

  it("preserves ancestor BU and Sub-BU cards when searching a deep leaf team and updates count (E04-REQ-05a)", async () => {
    seedOrgHierarchyFixture("PLATFORM_ADMIN");
    await mountAt("/organization", "fr");

    expect(await screen.findByTestId(`org-unit-row-${TEAM_RAG_ID}`)).toBeDefined();
    expect(screen.getByTestId("organization-search-count").textContent).toBe("4 unités affichées");

    const searchInput = screen.getByTestId("organization-search-input");
    fireEvent.change(searchInput, { target: { value: "Agents RAG" } });

    expect(screen.getByTestId(`org-unit-row-${BU_TECH_ID}`)).toBeDefined();
    expect(screen.getByTestId(`org-unit-row-${SUB_BU_AI_ID}`)).toBeDefined();
    expect(screen.getByTestId(`org-unit-row-${TEAM_RAG_ID}`)).toBeDefined();
    expect(screen.queryByTestId(`org-unit-row-${BU_FIN_ID}`)).toBeNull();
    expect(screen.getByTestId("organization-search-count").textContent).toBe("3 unités affichées");

    // Search non-existent unit -> empty search state
    fireEvent.change(searchInput, { target: { value: "introuvable-xyz" } });
    expect(screen.getByTestId("organization-search-empty-state")).toBeDefined();
    expect(screen.getByTestId("organization-search-count").textContent).toBe("0 unité affichée");

    // Clear restores all 4 rows
    fireEvent.click(screen.getByTestId("organization-search-clear-btn"));
    expect(screen.getByTestId(`org-unit-row-${BU_FIN_ID}`)).toBeDefined();
    expect(screen.getByTestId("organization-search-count").textContent).toBe("4 unités affichées");

    // Search by slug
    fireEvent.change(searchInput, { target: { value: "direction-finance" } });
    expect(screen.getByTestId(`org-unit-row-${BU_FIN_ID}`)).toBeDefined();
    expect(screen.queryByTestId(`org-unit-row-${BU_TECH_ID}`)).toBeNull();
    expect(screen.getByTestId("organization-search-count").textContent).toBe("1 unité affichée");
  });

  it("renders CornerDownRight connector, 32x32 icon actions, disables delete on parent unit with tooltip, and shows ontology lead badge (E04-REQ-05b)", async () => {
    seedOrgHierarchyFixture("PLATFORM_ADMIN");
    await mountAt("/organization", "fr");

    expect(await screen.findByTestId(`org-unit-row-${BU_TECH_ID}`)).toBeDefined();

    // CornerDownRight SVG connector on depth > 0 cards, absent on depth 0
    expect(screen.queryByTestId(`org-unit-tree-connector-${BU_TECH_ID}`)).toBeNull();
    const connector = screen.getByTestId(`org-unit-tree-connector-${TEAM_RAG_ID}`);
    expect(connector.querySelector('[data-orcia-icon="cornerDownRight"]')).not.toBeNull();

    // Ontology lead badge displayed on BU with ontologyLeadUserIds
    expect(screen.getByTestId(`org-unit-ontology-lead-badge-${BU_TECH_ID}`).textContent).toContain(
      "Référent Glossaire",
    );

    // Parent BU delete icon disabled with explanatory tooltip
    const parentDeleteBtn = screen.getByTestId(
      `delete-org-unit-btn-${BU_TECH_ID}`,
    ) as HTMLButtonElement;
    expect(parentDeleteBtn.disabled).toBe(true);
    expect(parentDeleteBtn.className).toContain("h-8 w-8");
    expect(parentDeleteBtn.parentElement?.getAttribute("title")).toContain("sous-unités");

    // Leaf TEAM actions are 32x32 icon-only buttons and open existing modals cleanly
    const membersBtn = screen.getByTestId(`manage-members-org-unit-btn-${TEAM_RAG_ID}`);
    const editBtn = screen.getByTestId(`edit-org-unit-btn-${TEAM_RAG_ID}`);
    const leafDeleteBtn = screen.getByTestId(
      `delete-org-unit-btn-${TEAM_RAG_ID}`,
    ) as HTMLButtonElement;
    expect(membersBtn.className).toContain("h-8 w-8");
    expect(editBtn.className).toContain("h-8 w-8");
    expect(leafDeleteBtn.className).toContain("h-8 w-8");
    expect(leafDeleteBtn.disabled).toBe(false);

    // Manage members modal still opens
    fireEvent.click(membersBtn);
    expect(await screen.findByTestId("manage-org-unit-members-modal")).toBeDefined();
    fireEvent.keyDown(window, { key: "Escape" });

    // Confirm delete modal still opens for leaf unit without children
    fireEvent.click(leafDeleteBtn);
    expect(await screen.findByTestId(`confirm-delete-org-unit-btn-${TEAM_RAG_ID}`)).toBeDefined();
    fireEvent.click(screen.getByTestId(`cancel-delete-org-unit-btn-${TEAM_RAG_ID}`));

    // Invite modal still opens
    fireEvent.click(screen.getByTestId("open-invite-org-user-modal-btn"));
    expect(await screen.findByTestId("invite-org-user-modal")).toBeDefined();
  });

  it("preserves read-only ancestor/sibling dimming for TEAM_LEAD and renders EN toolbar labels", async () => {
    seedOrgHierarchyFixture("TEAM_LEAD");
    await mountAt("/organization", "en");

    await waitFor(() => {
      expect(screen.getByTestId(`org-unit-row-${TEAM_RAG_ID}`).getAttribute("data-perimeter")).toBe(
        "active",
      );
    });
    expect(screen.getByTestId(`org-unit-row-${BU_TECH_ID}`).getAttribute("data-perimeter")).toBe(
      "ancestor",
    );
    expect(screen.getByTestId(`org-unit-row-${SUB_BU_AI_ID}`).getAttribute("data-perimeter")).toBe(
      "ancestor",
    );
    expect(screen.getByTestId(`org-unit-readonly-badge-${BU_TECH_ID}`).textContent).toBe(
      "Parent context",
    );
    expect(screen.getByTestId(`org-unit-readonly-badge-${BU_FIN_ID}`).textContent).toBe(
      "Other team — read-only",
    );
    expect(screen.queryByTestId(`edit-org-unit-btn-${BU_TECH_ID}`)).toBeNull();
    expect(screen.queryByTestId(`delete-org-unit-btn-${BU_FIN_ID}`)).toBeNull();
    expect(screen.getByTestId("organization-search-count").textContent).toBe("4 units displayed");
  });
});
