// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  clearPlatformSetupStorage,
  PLATFORM_SETUP_STATE_STORAGE_KEY,
  readStorageItem,
  writeCachedPlatformAdmin,
  writeCachedPlatformSetupState,
} from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
} from "./vitest.setup";

const WS_PERSONAL_ID = "0195f292-0000-7000-8000-000000000101";
const WS_TEAM_ID = "0195f292-0000-7000-8000-000000000102";
const TEAM_ID = "0195f292-0000-7000-8000-000000000011";

function seedTeamLeadWorkspaces(teamVisibility: "STANDARD" | "CONFIDENTIAL_RESTRICTED" = "CONFIDENTIAL_RESTRICTED") {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: TEAM_ID,
          name: "Équipe Rouge Gorge",
          slug: "equipe-rouge-gorge",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
          lead_user_id: "marc.lead@orcia.test",
          lead_user_ids: ["marc.lead@orcia.test"],
          member_user_ids: [],
        },
      ],
      workspaces: [
        {
          workspaceId: WS_PERSONAL_ID,
          slug: "personal-marc-01",
          name: "Espace personnel — Rouge Gorge",
          ownerUserId: "marc.lead@orcia.test",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Rouge Gorge",
          visibilityMode: "PRIVATE_USER",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: WS_TEAM_ID,
          slug: "rouge-gorge-team",
          name: "Projet Rouge Gorge",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Rouge Gorge",
          visibilityMode: teamVisibility,
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email: "marc.lead@orcia.test", displayName: "Marc Lead", roles: ["TEAM_LEAD"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "test-jwt-token",
    displayName: "Marc Lead",
    email: "marc.lead@orcia.test",
    roles: ["TEAM_LEAD"],
    activeHat: "TEAM_LEAD",
  });
}

async function mountWorkspaces(locale: "fr" | "en", workspaceId = WS_TEAM_ID) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [`/spaces/${workspaceId}/settings`] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  return render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
});

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
});

describe("Story 29.2 — Scoped PATCH /api/v1/workspaces/{id}, Rollback & Single Banner (Space Settings Visibility)", () => {
  it("routes team workspace visibility updates via PATCH /api/v1/workspaces/{id} from Settings (never PUT platform-setup-state)", async () => {
    seedTeamLeadWorkspaces("CONFIDENTIAL_RESTRICTED");
    const view = await mountWorkspaces("fr");

    await waitFor(() => {
      expect(screen.getByTestId("space-settings-header-title").textContent).toBe("Paramètres");
      expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Projet Rouge Gorge");
    });

    fireEvent.change(await screen.findByTestId(`workspace-card-visibility-select-${WS_TEAM_ID}`), {
      target: { value: "STANDARD" },
    });

    await waitFor(() => {
      expect(screen.getByTestId(`workspace-settings-visibility-badge-${WS_TEAM_ID}`).textContent).toContain(
        "Collectif",
      );
    });

    const calls = getRecordedVitestApiCalls();
    expect(
      calls.some((c) => c.method === "PATCH" && c.path === `/api/v1/workspaces/${WS_TEAM_ID}`),
    ).toBe(true);
    expect(
      calls.some((c) => c.method === "PUT" && c.path === "/api/v1/bootstrap/platform-setup-state"),
    ).toBe(false);
    expect(screen.queryByTestId("platform-sync-error-banner")).toBeNull();

    view.unmount();
  });

  it("hides team visibility controls on PRIVATE_USER and rolls back React state & localStorage on 403 team PATCH with strictly 1 banner without ⚠️", async () => {
    seedTeamLeadWorkspaces("CONFIDENTIAL_RESTRICTED");
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : (input as Request).url;
      if (url.includes(`/api/v1/workspaces/${WS_TEAM_ID}`) && init?.method === "PATCH") {
        return new Response(
          JSON.stringify({
            type: "about:blank", title: "Accès refusé", status: 403,
            detail: "Droits insuffisants pour modifier la visibilité de cet espace.",
            error_code: "ERR_FORBIDDEN_WORKSPACE_VISIBILITY",
          }),
          { status: 403, headers: { "Content-Type": "application/problem+json" } },
        );
      }
      return origFetch(input, init);
    });

    const view = await mountWorkspaces("fr");
    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Projet Rouge Gorge");
    });
    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    fireEvent.click(await screen.findByTestId(`space-switcher-option-${WS_PERSONAL_ID}`));
    expect(await screen.findByTestId("workspace-personal-finops-notice")).toBeDefined();
    expect(screen.queryByTestId(`workspace-card-visibility-select-${WS_PERSONAL_ID}`)).toBeNull();

    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    fireEvent.click(await screen.findByTestId(`space-switcher-option-${WS_TEAM_ID}`));
    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Projet Rouge Gorge");
    });

    const cachedBefore = readStorageItem(PLATFORM_SETUP_STATE_STORAGE_KEY);
    fireEvent.change(await screen.findByTestId(`workspace-card-visibility-select-${WS_TEAM_ID}`), {
      target: { value: "STANDARD" },
    });

    const alertBanner = await screen.findByTestId("space-secondary-feedback-banner");
    expect(alertBanner.getAttribute("role")).toBe("alert");
    expect(alertBanner.textContent).not.toContain("⚠️");
    expect(screen.queryByTestId("platform-sync-error-banner")).toBeNull();
    expect(screen.getAllByRole("alert")).toHaveLength(1);
    expect(screen.getByTestId(`workspace-settings-visibility-badge-${WS_TEAM_ID}`).textContent).toContain("Confidentiel");
    expect((screen.getByTestId(`workspace-card-visibility-select-${WS_TEAM_ID}`) as HTMLSelectElement).value).toBe("CONFIDENTIAL_RESTRICTED");
    expect(readStorageItem(PLATFORM_SETUP_STATE_STORAGE_KEY)).toBe(cachedBefore);
    view.unmount();
  });

  it("renders localized EN error banner without ⚠️ when PATCH fails in English locale", async () => {
    seedTeamLeadWorkspaces("CONFIDENTIAL_RESTRICTED");
    await createOrciaApiClient({ baseUrl: "" }).updateUserPreferences({ locale: "en" });
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : (input as Request).url;
      if (url.includes(`/api/v1/workspaces/${WS_TEAM_ID}`) && init?.method === "PATCH") {
        return new Response(
          JSON.stringify({
            type: "about:blank", title: "Personal workspace visibility locked", status: 403,
            detail: "Visibility transition denied.", error_code: "ERR_PRIVATE_WORKSPACE_VISIBILITY_LOCKED",
          }),
          { status: 403, headers: { "Content-Type": "application/problem+json" } },
        );
      }
      return origFetch(input, init);
    });

    const view = await mountWorkspaces("en");
    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Projet Rouge Gorge");
    });
    fireEvent.change(await screen.findByTestId(`workspace-card-visibility-select-${WS_TEAM_ID}`), {
      target: { value: "STANDARD" },
    });

    const alertBanner = await screen.findByTestId("space-secondary-feedback-banner");
    expect(alertBanner.getAttribute("role")).toBe("alert");
    expect(alertBanner.textContent).toContain("Personal workspace visibility locked");
    expect(alertBanner.textContent).toContain("Workspace visibility");
    expect(alertBanner.textContent).not.toContain("⚠️");
    expect(screen.queryByTestId("platform-sync-error-banner")).toBeNull();
    view.unmount();
  });

  it("persists POST create + instructions across cold storage clear and remount (F5)", async () => {
    seedVitestPlatformSetupState(
      {
        org_units: [
          {
            id: TEAM_ID,
            name: "Équipe Rouge Gorge",
            slug: "equipe-rouge-gorge",
            kind: "TEAM",
            level: "TEAM",
            parentId: null,
            billingEnabled: true,
          },
        ],
      },
      { email: "admin@orcia.test", displayName: "Admin", roles: ["PLATFORM_ADMIN"] },
    );
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "test-jwt-token",
      displayName: "Admin",
      email: "admin@orcia.test",
      roles: ["PLATFORM_ADMIN"],
      activeHat: "PLATFORM_ADMIN",
    });

    const firstView = await mountWorkspaces("fr");
    fireEvent.click(await screen.findByTestId("sidebar-space-switcher-trigger"));
    fireEvent.click(await screen.findByTestId("sidebar-space-switcher-new-space-btn"));
    fireEvent.change(await screen.findByTestId("create-space-name-input"), {
      target: { value: "Espace Persistant" },
    });
    fireEvent.click(screen.getByTestId("create-space-submit-btn"));

    fireEvent.click(await screen.findByTestId("space-nav-item-settings"));
    await waitFor(() => {
      expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Espace Persistant");
    });

    const createdBadge = document.querySelector('[data-testid^="workspace-settings-visibility-badge-"]');
    const wsId = createdBadge!.getAttribute("data-testid")!.replace("workspace-settings-visibility-badge-", "");
    const visSelect = (await screen.findByTestId(`workspace-card-visibility-select-${wsId}`)) as HTMLSelectElement;
    expect(visSelect.value).toBe("STANDARD");
    expect(Array.from(visSelect.options).map((o) => o.value)).not.toContain("CONFIDENTIAL_RESTRICTED");

    fireEvent.change(screen.getByTestId("workspace-instructions-textarea"), {
      target: { value: "Consigne persistante F5." },
    });
    fireEvent.click(screen.getByTestId("workspace-instructions-save-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("workspace-instructions-saved-badge")).toBeDefined();
    });

    await waitFor(() => {
      expect(screen.queryByTestId("create-workspace-modal")).toBeNull();
    });
    firstView.unmount();
    writeCachedPlatformSetupState(null);
    writeCachedPlatformAdmin(null);

    const remountView = await mountWorkspaces("fr", wsId);
    await waitFor(() => {
      expect(screen.getByTestId(`workspace-settings-visibility-badge-${wsId}`).textContent).toContain(
        "Collectif",
      );
      expect((screen.getByTestId("workspace-instructions-textarea") as HTMLTextAreaElement).value).toBe(
        "Consigne persistante F5.",
      );
    });

    remountView.unmount();
  });
});
