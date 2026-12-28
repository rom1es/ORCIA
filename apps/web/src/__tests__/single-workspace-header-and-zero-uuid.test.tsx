// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import {
  clearLastVisitedWorkspaceId,
  LAST_VISITED_WORKSPACE_SESSION_KEY,
} from "../components/sessionLastVisitedSpace";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

function ensureWorkingLocalStorage(): void {
  if (typeof window !== "undefined" && typeof window.localStorage?.getItem === "function") {
    return;
  }
  const backing = new Map<string, string>();
  const memoryStorage: Storage = {
    get length() {
      return backing.size;
    },
    clear() {
      backing.clear();
    },
    getItem(key: string) {
      return backing.get(key) ?? null;
    },
    key(index: number) {
      return Array.from(backing.keys())[index] ?? null;
    },
    removeItem(key: string) {
      backing.delete(key);
    },
    setItem(key: string, value: string) {
      backing.set(key, String(value));
    },
  };
  Object.defineProperty(window, "localStorage", { value: memoryStorage, configurable: true });
  Object.defineProperty(globalThis, "localStorage", { value: memoryStorage, configurable: true });
}

const PERSONAL_WS_ID = "0195f000-0000-7000-8000-000000000111";
const PERSONAL_WS_SLUG = `personal-${PERSONAL_WS_ID}`;
const TEAM_WS_ID = "0195f000-0000-7000-8000-000000000222";

function seedWorkspacesState() {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0195f000-0000-7000-8000-000000000010",
          name: "Équipe Produit",
          slug: "equipe-produit",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: PERSONAL_WS_ID,
          slug: PERSONAL_WS_SLUG,
          name: "Mon Espace Personnel",
          ownerUserId: "alice@orcia.test",
          ownerOrgUnitId: "0195f000-0000-7000-8000-000000000010",
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "PRIVATE_USER",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: TEAM_WS_ID,
          slug: "espace-socle-ia",
          name: "Espace Socle IA",
          ownerOrgUnitId: "0195f000-0000-7000-8000-000000000010",
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "RUN",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    {
      email: "alice@orcia.test",
      displayName: "Alice Produit",
      roles: ["PLATFORM_ADMIN"],
    },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "test-jwt-token",
    displayName: "Alice Produit",
    email: "alice@orcia.test",
    roles: ["PLATFORM_ADMIN"],
    activeHat: "PLATFORM_ADMIN",
  });
}

async function mountAtWorkspaces(locale: "fr" | "en", workspaceId = TEAM_WS_ID) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [`/spaces/${workspaceId}/settings`] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const rendered = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { ...rendered, router };
}

beforeEach(() => {
  ensureWorkingLocalStorage();
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearLastVisitedWorkspaceId();
  clearSavedActiveScopeId();
});

afterEach(() => {
  cleanup();
});

describe("Story 28.1 — Single Compact Workspace Header, Sidebar Scope Sync & Zero UUID Leak", () => {
  it("renders dedicated Space Settings header synced bidirectionally with the Sidebar selector, survives F5, and leaks zero personal-<uuid> strings", async () => {
    seedWorkspacesState();
    const first = await mountAtWorkspaces("fr");

    const header = await screen.findByTestId("space-settings-header");
    expect(header).toBeDefined();
    expect(screen.queryByTestId("workspaces-header-and-filters-bar")).toBeNull();
    expect(screen.queryByTestId("workspaces-summary-cards-grid")).toBeNull();
    expect(screen.queryByTestId("module-uri-badge-admin")).toBeNull();
    expect(screen.queryByTestId("workspace-default-destination")).toBeNull();
    expect(screen.queryByTestId("spaces-open-glossary-link")).toBeNull();

    expect(screen.getByTestId("space-settings-header-title").textContent).toBe("Paramètres");
    expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Espace Socle IA");
    expect(screen.getByTestId(`workspace-settings-visibility-badge-${TEAM_WS_ID}`).textContent).toContain(
      "Collectif",
    );
    expect(screen.queryByTestId(`workspace-phase-badge-${TEAM_WS_ID}`)).toBeNull();
    expect(screen.queryByTestId("workspaces-active-switcher-select")).toBeNull();
    expect(window.sessionStorage.getItem(LAST_VISITED_WORKSPACE_SESSION_KEY)).toBe(TEAM_WS_ID);

    // Switch via contextual sidebar Space Switcher -> Personal Space, zero personal-<uuid> or UUIDv7 leak
    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    expect(await screen.findByTestId("sidebar-space-switcher-new-space-btn")).toBeDefined();
    fireEvent.click(await screen.findByTestId(`space-switcher-option-${PERSONAL_WS_ID}`));

    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-0").textContent).toBe(
        "Mon espace personnel",
      );
      expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
      expect(window.sessionStorage.getItem(LAST_VISITED_WORKSPACE_SESSION_KEY)).toBe(
        PERSONAL_WS_ID,
      );
    });
    expect(screen.queryByTestId(`workspace-phase-badge-${PERSONAL_WS_ID}`)).toBeNull();
    expect(first.container.textContent ?? "").not.toContain(PERSONAL_WS_SLUG);
    expect(first.container.textContent ?? "").not.toContain(PERSONAL_WS_ID);

    fireEvent.click(screen.getByTestId("space-nav-item-deliverables"));
    const deliverablesPanel = await screen.findByTestId("workspace-deliverables-panel");
    expect(deliverablesPanel.textContent).toContain(
      "orcia://workspaces/mon-espace-personnel/deliverables",
    );
    expect(deliverablesPanel.textContent).not.toContain(PERSONAL_WS_SLUG);

    // F5 reload simulation -> session lastVisitedWorkspaceId restores Mon Espace Personnel cleanly
    first.unmount();
    cleanup();

    const reloaded = await mountAtWorkspaces("fr", PERSONAL_WS_ID);
    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-0").textContent).toBe(
        "Mon espace personnel",
      );
      expect(screen.getByTestId("sidebar-space-switcher-trigger").textContent).toContain(
        "Mon espace personnel",
      );
    });

    // Reverse switch back to Team Space via Space Switcher -> header & breadcrumb update immediately
    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    fireEvent.click(await screen.findByTestId(`space-switcher-option-${TEAM_WS_ID}`));
    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Espace Socle IA");
      expect(screen.getByTestId(`workspace-settings-visibility-badge-${TEAM_WS_ID}`).textContent).toContain(
        "Collectif",
      );
    });
    reloaded.unmount();
  });

  it("renders the Space Settings header cleanly in English (en) without French leakage or raw UUIDs", async () => {
    seedWorkspacesState();
    await createOrciaApiClient({ baseUrl: "" }).updateUserPreferences({ locale: "en" });
    const view = await mountAtWorkspaces("en");

    await screen.findByTestId("space-settings-header");
    await waitFor(() => {
      expect(screen.getByTestId(`workspace-settings-visibility-badge-${TEAM_WS_ID}`).textContent).toContain(
        "Team",
      );
    });
    expect(screen.queryByTestId(`workspace-phase-badge-${TEAM_WS_ID}`)).toBeNull();
    expect(screen.queryByTestId("workspaces-active-switcher-select")).toBeNull();
    expect(screen.queryByTestId("spaces-open-glossary-link")).toBeNull();
    expect(screen.getByTestId("space-settings-header-title").textContent).toBe("Settings");

    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    expect((await screen.findByTestId("sidebar-space-switcher-new-space-btn")).textContent).toContain("New space");
    fireEvent.click(await screen.findByTestId(`space-switcher-option-${PERSONAL_WS_ID}`));
    await waitFor(() => {
      expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
      expect(screen.queryByTestId(`workspace-phase-badge-${PERSONAL_WS_ID}`)).toBeNull();
    });
    expect(view.container.textContent ?? "").not.toContain(PERSONAL_WS_SLUG);
    view.unmount();
  });
});
