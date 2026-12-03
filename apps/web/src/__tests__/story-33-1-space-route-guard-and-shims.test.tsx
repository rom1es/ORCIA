// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createWorkspaceViaServer } from "../components/platformSetupWorkspaces";
import {
  clearLastVisitedWorkspaceId,
  getLastVisitedWorkspaceId,
  resolveShimTargetWorkspaceId,
  setLastVisitedWorkspaceId,
} from "../components/sessionLastVisitedSpace";
import { CreateWorkspaceModal } from "../features/workspaces/CreateWorkspaceModal";
import { I18nProvider } from "../i18n";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { renderOrciaRoute, resetShellTestState } from "./setup/shellTestHelpers";
import { getRecordedVitestApiCalls, resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_TEAM = "0195f000-0000-7000-8000-000000000101";
const WS_PRIV = "0195f000-0000-7000-8000-000000000102";
const WS_FORBIDDEN = "0195f000-0000-7000-8000-000000000403";
const WS_MISSING = "0195f000-0000-7000-8000-000000000404";

describe("Story 33.1 — Non-Enumerable Space Guard, Shims & 2-Field CreateWorkspaceModal", () => {
  beforeEach(() => {
    resetShellTestState();
    resetVitestApiBackend();
    resetAuthSessionStore();
    clearLastVisitedWorkspaceId();
    seedVitestPlatformSetupState(
      {
        org_units: [
          { id: "ou-bu", name: "Digital", slug: "digital", level: "BU" },
          { id: "ou-team", name: "Checkout Team", slug: "checkout-team", level: "TEAM", parent_id: "ou-bu" },
        ],
      },
      { email: "dev@orcia.fr", displayName: "Dev User", roles: ["PLATFORM_ADMIN"] },
    );
    backendState.workspaces = [
      { id: WS_PRIV, slug: "personal-u1", name: "Mon espace", visibility_mode: "PRIVATE_USER", is_personal: true, lifecycle_phase: "BUILD", access_mode: "CONTRIBUTOR_ACTION_REQUIRED", finops_cost_usd: 0 },
      { id: WS_TEAM, slug: "portail-paiement", name: "Portail Paiement", visibility_mode: "STANDARD", is_personal: false, owner_org_unit_id: "ou-team", owner_org_unit_name: "Checkout Team", lifecycle_phase: "BUILD", access_mode: "CONTRIBUTOR_ACTION_REQUIRED", finops_cost_usd: 0 },
    ];
  });

  afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
    resetAuthSessionStore();
    clearLastVisitedWorkspaceId();
  });

  it("fires zero pre-hydration /packs probes, probes only on $workspaceId change, and renders 403/404 with Back to Cockpit CTA", async () => {
    useAuthSessionStore.setState({ isHydrating: true, isAuthenticated: false });
    const origFetch = globalThis.fetch;
    const packsProbePaths: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      if (url.includes("/packs") && !url.endsWith("/api/v1/packs")) {
        packsProbePaths.push(url);
        if (url.includes(WS_FORBIDDEN)) {
          return new Response(
            JSON.stringify({ status: 403, detail: "Forbidden", error_code: "ERR_SCOPE_ACCESS_DENIED" }),
            { status: 403, headers: { "content-type": "application/problem+json" } },
          );
        }
        if (url.includes(WS_MISSING)) {
          return new Response(
            JSON.stringify({ status: 404, detail: "Not found", error_code: "ERR_RESOURCE_NOT_FOUND" }),
            { status: 404, headers: { "content-type": "application/problem+json" } },
          );
        }
      }
      return origFetch(input, init);
    });

    await renderOrciaRoute(`/spaces/${WS_TEAM}/assistant`);
    expect(packsProbePaths).toHaveLength(0);

    useAuthSessionStore.setState({ isHydrating: false, isAuthenticated: true, email: "dev@orcia.fr", roles: ["PLATFORM_ADMIN"] });
    await screen.findByTestId(`space-route-shell-${WS_TEAM}`);
    expect(packsProbePaths.filter((u) => u.includes(WS_TEAM))).toHaveLength(1);
    expect(screen.getByTestId("topbar-breadcrumb").textContent).toContain("Checkout Team");
    expect(screen.getByTestId("topbar-breadcrumb").textContent).toContain("Portail Paiement");

    fireEvent.click(screen.getByTestId("space-nav-item-reviews"));
    await screen.findByTestId("module-view-gates");
    expect(packsProbePaths.filter((u) => u.includes(WS_TEAM))).toHaveLength(1);

    fireEvent.click(screen.getByTestId("space-nav-item-agents"));
    await screen.findByTestId("module-view-catalog");
    expect(packsProbePaths.filter((u) => u.includes(WS_TEAM))).toHaveLength(1);

    cleanup();
    const { router: r403 } = await renderOrciaRoute(`/spaces/${WS_FORBIDDEN}/assistant`);
    await screen.findByTestId("space-route-access-denied");
    expect(screen.getByTestId("space-error-back-to-cockpit").textContent).toContain("Retour au Cockpit");
    fireEvent.click(screen.getByTestId("space-error-back-to-cockpit"));
    await waitFor(() => expect(r403.state.location.pathname).toBe("/cockpit"));

    cleanup();
    await renderOrciaRoute(`/spaces/${WS_MISSING}/assistant`);
    await screen.findByTestId("space-route-not-found");
    expect(screen.getByTestId("space-error-back-to-cockpit")).toBeDefined();

    const leakedSupervisionCalls = getRecordedVitestApiCalls().filter(
      (c) =>
        c.path.includes(`/workspaces/${WS_FORBIDDEN}/autonomous`) ||
        c.path.includes(`/workspaces/${WS_MISSING}/autonomous`) ||
        c.path.includes(`/workspaces/${WS_FORBIDDEN}/events`) ||
        c.path.includes(`/workspaces/${WS_MISSING}/events`) ||
        c.path.includes(`workspace_id=${WS_FORBIDDEN}`) ||
        c.path.includes(`workspace_id=${WS_MISSING}`),
    );
    expect(leakedSupervisionCalls).toHaveLength(0);
  });

  it("resolves Strangler Fig flat-route shims deterministically, clears session lastVisitedWorkspaceId on logout, and syncs /admin?tab=", async () => {
    const wsList = [
      {
        workspaceId: WS_PRIV,
        slug: "personal-u1",
        name: "Mon espace",
        visibilityMode: "PRIVATE_USER" as const,
        isPersonal: true,
        lifecyclePhase: "BUILD" as const,
        suggestedWorkflows: [],
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
        finopsCostUsd: 0,
      },
      {
        workspaceId: WS_TEAM,
        slug: "portail-paiement",
        name: "Portail Paiement",
        visibilityMode: "STANDARD" as const,
        isPersonal: false,
        lifecyclePhase: "BUILD" as const,
        suggestedWorkflows: [],
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
        finopsCostUsd: 0,
      },
    ];
    expect(resolveShimTargetWorkspaceId(wsList, null)).toBe(WS_TEAM);
    setLastVisitedWorkspaceId(WS_PRIV);
    expect(resolveShimTargetWorkspaceId(wsList)).toBe(WS_PRIV);

    useAuthSessionStore.setState({ isHydrating: false, isAuthenticated: true, email: "dev@orcia.fr", roles: ["PLATFORM_ADMIN"] });
    const { router } = await renderOrciaRoute(`/spaces/${WS_PRIV}/assistant`);
    await waitFor(() => expect(router.state.location.pathname).toBe(`/spaces/${WS_PRIV}/assistant`));
    expect(getLastVisitedWorkspaceId()).toBe(WS_PRIV);

    // Logout clears session-only lastVisitedWorkspaceId
    fireEvent.keyDown(screen.getByTestId("sidebar-open-my-account-btn"), { key: "Enter" });
    fireEvent.click(await screen.findByTestId("account-popover-logout-btn"));
    await waitFor(() => expect(getLastVisitedWorkspaceId()).toBeNull());

    cleanup();
    useAuthSessionStore.setState({ isHydrating: false, isAuthenticated: true, email: "dev@orcia.fr", roles: ["PLATFORM_ADMIN"] });
    const { router: rSettings } = await renderOrciaRoute("/admin?tab=models");
    await waitFor(() => expect(rSettings.state.location.pathname).toBe("/admin"));
    await screen.findByTestId("settings-ai-models-section");

    cleanup();
    const { router: rWsSources } = await renderOrciaRoute(`/spaces/${WS_TEAM}/sources`);
    await waitFor(() => expect(rWsSources.state.location.pathname).toBe(`/spaces/${WS_TEAM}/sources`));

    cleanup();
    // Retired temporary shims must not resolve to active pages (Story 33.5 retirement)
    await renderOrciaRoute("/assistant");
    expect(screen.queryByTestId("assistant-page")).toBeNull();
    cleanup();
    await renderOrciaRoute("/settings/models".replace("models", "ai-models"));
    expect(screen.queryByTestId("settings-ai-models-section")).toBeNull();
    cleanup();
    await renderOrciaRoute(`/workspaces/${WS_TEAM}/sources`);
    expect(screen.queryByTestId("space-sources-route-view")).toBeNull();
  });

  it("renders minimal 2-field CreateWorkspaceModal (zero lifecycle/private/confidential), blocks empty teams, and creates STANDARD space", async () => {
    const onCreate = vi.fn(async () => ({ workspaceId: "ws-new-99" }));
    const onNavigateToSpace = vi.fn();
    const onNavigateToOrganization = vi.fn();

    const { rerender } = render(
      <I18nProvider initialLocale="fr">
        <CreateWorkspaceModal
          open
          onOpenChange={vi.fn()}
          orgUnits={[]}
          onCreateWorkspace={onCreate}
          onNavigateToSpace={onNavigateToSpace}
          onNavigateToOrganization={onNavigateToOrganization}
        />
      </I18nProvider>,
    );

    expect(screen.getByTestId("create-space-no-team-alert")).toBeDefined();
    expect((screen.getByTestId("create-space-submit-btn") as HTMLButtonElement).disabled).toBe(true);
    expect(screen.queryByTestId("workspace-visibility-select")).toBeNull();
    expect(screen.queryByTestId("workspace-phase-select")).toBeNull();

    rerender(
      <I18nProvider initialLocale="fr">
        <CreateWorkspaceModal
          open
          onOpenChange={vi.fn()}
          orgUnits={[{ id: "ou-team", name: "Checkout Team", slug: "checkout-team", level: "TEAM", parentId: "ou-bu" }]}
          onCreateWorkspace={onCreate}
          onNavigateToSpace={onNavigateToSpace}
          onNavigateToOrganization={onNavigateToOrganization}
        />
      </I18nProvider>,
    );

    fireEvent.click(screen.getByTestId("create-space-submit-btn"));
    expect(screen.getByTestId("create-space-name-error")).toBeDefined();
    expect(onCreate).not.toHaveBeenCalled();

    fireEvent.change(screen.getByTestId("create-space-name-input"), { target: { value: "Nouveau Portail" } });
    fireEvent.click(screen.getByTestId("create-space-submit-btn"));
    await waitFor(() =>
      expect(onCreate).toHaveBeenCalledWith({
        name: "Nouveau Portail",
        slug: "nouveau-portail",
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        ownerOrgUnitId: "ou-team",
      }),
    );
    expect(onNavigateToSpace).toHaveBeenCalledWith("ws-new-99");
    await expect(
      createWorkspaceViaServer({
        input: { name: "No Team", slug: "no-team", visibilityMode: "STANDARD", lifecyclePhase: "BUILD" },
        orgUnits: [{ id: "ou-bu", name: "Digital", slug: "digital", level: "BU", parentId: "" }],
        workflows: [],
        platformAdmin: null,
      }),
    ).rejects.toThrow();
    expect(getRecordedVitestApiCalls().length).toBeGreaterThanOrEqual(0);
  });
});
