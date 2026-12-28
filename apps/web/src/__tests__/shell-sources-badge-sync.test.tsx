import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { mergeWorkspacesPreferLocal } from "../components/platformSetupHydrationMappers";
import {
  clearPlatformSetupStorage,
  EMPTY_PLATFORM_SETUP_STATE,
} from "../components/platformSetupStorageHelpers";
import { deriveShellScopeAndBreadcrumbs } from "../components/shellBreadcrumbAndScope";
import { DICTIONARIES } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";
import {
  resetVitestConnectorsMockState,
  seedVitestConnectorsInitialData,
} from "./vitestConnectorsMockHandlers";

const WS_ACME_ID = "0195f000-0000-7000-8000-000000000401";
const WS_OTHER_ID = "0195f000-0000-7000-8000-000000000402";
const OU_TEAM_ID = "0195f000-0000-7000-8000-000000000101";

async function renderAppAtRoute(initialEntry: string) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialEntry] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { ...view, router, queryClient };
}

describe("Sidebar space-nav-badge-sources sync with PG18 workspace datasources", () => {
  beforeEach(() => {
    clearPlatformSetupStorage();
    resetAuthSessionStore();
    resetVitestApiBackend();
    resetVitestConnectorsMockState();
  });

  afterEach(() => {
    cleanup();
    clearPlatformSetupStorage();
    resetAuthSessionStore();
    resetVitestApiBackend();
    resetVitestConnectorsMockState();
  });

  it("applies precedence: live spaceSourcesCountByWs (including 0) -> ws.datasourcesCount -> legacy setup.datasources", () => {
    const baseSetup = {
      ...EMPTY_PLATFORM_SETUP_STATE,
      scopes: [],
      platformAdmin: null,
      accostageSummary: {
        adminCreated: true,
        hasModels: true,
        hasOrgUnits: true,
        hasWorkspaces: true,
        hasSources: true,
        hasWorkflows: false,
        completedCount: 5,
        totalCount: 6 as const,
        isDay0Complete: false,
      },
      orgUnits: [
        {
          id: OU_TEAM_ID,
          name: "Équipe ACME",
          slug: "acme-team",
          level: "TEAM" as const,
          parentId: "scope-global",
          billingEnabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: WS_ACME_ID,
          slug: "acme",
          name: "ACME",
          ownerOrgUnitId: OU_TEAM_ID,
          visibilityMode: "STANDARD" as const,
          lifecyclePhase: "BUILD" as const,
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
          finopsCostUsd: 0,
          datasourcesCount: 2,
        },
        {
          workspaceId: WS_OTHER_ID,
          slug: "legacy-ws",
          name: "Legacy WS",
          ownerOrgUnitId: OU_TEAM_ID,
          visibilityMode: "STANDARD" as const,
          lifecyclePhase: "BUILD" as const,
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
          finopsCostUsd: 0,
        },
      ],
      datasources: [
        {
          id: "legacy-ds-1",
          workspaceName: "Legacy WS",
          alias: "Legacy Confluence",
          scheme: "confluence" as const,
          uri: "https://confluence.local/legacy",
          executionIdentity: "passthrough" as const,
          freshnessTtlDays: 30,
          tripartiteStatus: "ALIGNED" as const,
        },
      ],
    };

    const common = {
      pathname: `/spaces/${WS_ACME_ID}/assistant`,
      locale: "fr" as const,
      auth: {
        isAuthenticated: true,
        roles: ["CONTRIBUTOR"],
        readOnlyObserver: false,
        email: "dev@orcia.test",
        displayName: "Dev User",
        mustChangePassword: false,
      },
      setup: baseSetup,
      activeScopeId: WS_ACME_ID,
      spacePacksCountByWs: {},
      selectedModuleOverride: null,
      selectedMenuKeyOverride: null,
      dictionary: DICTIONARIES.fr,
      autonomousRuns: [],
      inboxNotifications: [],
      lastClaimEvent: null,
    };

    // 1. Hydrated ws.datasourcesCount wins when live override is absent, legacy fallback applies for WS_OTHER_ID
    const hydratedDerived = deriveShellScopeAndBreadcrumbs({
      ...common,
      spaceSourcesCountByWs: {},
    });
    expect(hydratedDerived.activeSpace?.connectedSourcesCount).toBe(2);
    expect(
      hydratedDerived.shellSpaces.find((s) => s.workspaceId === WS_OTHER_ID)?.connectedSourcesCount,
    ).toBe(1);

    // 2. Live count 0 overrides stale hydrated ws.datasourcesCount=2 (e.g. after deleting last source)
    const liveZeroDerived = deriveShellScopeAndBreadcrumbs({
      ...common,
      spaceSourcesCountByWs: { [WS_ACME_ID]: 0 },
    });
    expect(liveZeroDerived.activeSpace?.connectedSourcesCount).toBe(0);
  });

  it("prefers fresh server datasourcesCount over stale local cached 0 in mergeWorkspacesPreferLocal", () => {
    const hydrated = [
      {
        workspaceId: WS_ACME_ID,
        slug: "acme",
        name: "ACME",
        ownerOrgUnitId: OU_TEAM_ID,
        visibilityMode: "STANDARD" as const,
        lifecyclePhase: "BUILD" as const,
        suggestedWorkflows: [],
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
        finopsCostUsd: 0,
        datasourcesCount: 3,
      },
      {
        workspaceId: WS_OTHER_ID,
        slug: "other",
        name: "Other",
        ownerOrgUnitId: OU_TEAM_ID,
        visibilityMode: "STANDARD" as const,
        lifecyclePhase: "BUILD" as const,
        suggestedWorkflows: [],
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
        finopsCostUsd: 0,
      },
    ];
    const local = [
      { ...hydrated[0]!, datasourcesCount: 0 },
      { ...hydrated[1]!, datasourcesCount: 2 },
    ];
    const merged = mergeWorkspacesPreferLocal(hydrated, local);
    expect(merged.find((w) => w.workspaceId === WS_ACME_ID)?.datasourcesCount).toBe(3);
    expect(merged.find((w) => w.workspaceId === WS_OTHER_ID)?.datasourcesCount).toBe(2);
  });

  it("displays real per-workspace datasources_count for non-PLATFORM_ADMIN on /spaces/$wsId/assistant and updates on space switch", async () => {
    // Simulate non-PLATFORM_ADMIN where /api/v1/bootstrap/platform-setup-state returns public payload (no workspaces/datasources)
    seedVitestPlatformSetupState(
      { is_initialized: true, step: "READY" },
      { email: "admin@orcia.test", displayName: "Admin" },
    );
    backendState.orgUnits = [
      {
        id: OU_TEAM_ID,
        slug: "acme-team",
        name: "Équipe ACME",
        kind: "TEAM",
        parent_id: null,
        billing_enabled: true,
        lead_user_id: null,
        member_user_ids: [],
      },
    ];
    backendState.workspaces = [
      {
        id: WS_ACME_ID,
        slug: "acme",
        name: "ACME",
        owner_org_unit_id: OU_TEAM_ID,
        visibility_mode: "STANDARD",
        lifecycle_phase: "BUILD",
        is_personal: false,
        effective_role: "CONTRIBUTOR",
        access_mode: "CONTRIBUTOR_ACTION_REQUIRED",
        access_origin: "DIRECT_TEAM",
        finops_cost_usd: 0,
        datasources: [],
      },
      {
        id: WS_OTHER_ID,
        slug: "core-payments",
        name: "Core Payments",
        owner_org_unit_id: OU_TEAM_ID,
        visibility_mode: "STANDARD",
        lifecycle_phase: "BUILD",
        is_personal: false,
        effective_role: "CONTRIBUTOR",
        access_mode: "CONTRIBUTOR_ACTION_REQUIRED",
        access_origin: "DIRECT_TEAM",
        finops_cost_usd: 0,
        datasources: [],
      },
    ];
    seedVitestConnectorsInitialData({
      datasources: [
        {
          id: "ds-acme-git-1",
          workspace_id: WS_ACME_ID,
          alias: "ACME Core Repo",
          scheme: "git",
          uri: "https://gitlab.corp.internal/acme/core.git",
          connector_id: null,
          sync_identity_mode: "SERVICE_ACCOUNT",
          service_account_id: null,
          referent_user_id: null,
          source_nature: "SOURCE_CODE",
          sync_mode: "WEBHOOK_PUSH",
          freshness_status: "SYNCED",
          created_at_iso: new Date().toISOString(),
        },
        {
          id: "ds-acme-doc-2",
          workspace_id: WS_ACME_ID,
          alias: "ACME Specs",
          scheme: "confluence",
          uri: "https://confluence.corp.internal/acme",
          connector_id: null,
          sync_identity_mode: "SERVICE_ACCOUNT",
          service_account_id: null,
          referent_user_id: null,
          source_nature: "DOCUMENT_KB",
          sync_mode: "POLLING_24H",
          freshness_status: "SYNCED",
          created_at_iso: new Date().toISOString(),
        },
      ],
    });

    useAuthSessionStore.getState().setAuthSession({
      email: "contributor@orcia.test",
      displayName: "Contributor Test",
      roles: ["CONTRIBUTOR"],
      activeHat: "CONTRIBUTOR",
    });

    await renderAppAtRoute(`/spaces/${WS_ACME_ID}/assistant`);

    await waitFor(() => {
      expect(screen.getByTestId("space-nav-badge-sources").textContent).toBe("2");
    });

    // Switch to Core Payments space (0 datasources) via sidebar switcher
    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    await waitFor(() => {
      expect(screen.getByTestId(`space-switcher-option-${WS_OTHER_ID}`)).toBeDefined();
    });
    fireEvent.click(screen.getByTestId(`space-switcher-option-${WS_OTHER_ID}`));

    await waitFor(() => {
      expect(screen.getByTestId("space-nav-badge-sources").textContent).toBe("0");
    });
  });
});
