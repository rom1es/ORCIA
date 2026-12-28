// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearLastVisitedWorkspaceId } from "../components/sessionLastVisitedSpace";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f000-0000-7000-8000-000000000244";
const OTHER_WS_ID = "0195f000-0000-7000-8000-000000000245";
const TEAM_ID = "0195f000-0000-7000-8000-000000000031";

function seedSpaceDeliverables() {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: TEAM_ID,
          name: "Équipe Produit",
          slug: "equipe-produit",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
          lead_user_id: "alice.lead@orcia.test",
          lead_user_ids: ["alice.lead@orcia.test"],
          member_user_ids: [],
        },
      ],
      workspaces: [
        {
          workspaceId: WS_ID,
          slug: "espace-livrables",
          name: "Espace Livrables",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "RUN",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: OTHER_WS_ID,
          slug: "espace-voisin",
          name: "Espace Voisin",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "RUN",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      runs: [
        {
          runId: "run-deliv-1",
          workspaceId: WS_ID,
          workspaceName: "Espace Livrables",
          title: "Dossier Architecture Plateforme",
          status: "COMPLETED",
          currentStepKey: "wf-arch-publish",
          executionMode: "COACHING",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          budgetConsumedUsd: 0.3,
          blackboardSummary: "Architecture validée pour déploiement.",
        },
        {
          runId: "run-deliv-2",
          workspaceId: WS_ID,
          workspaceName: "Espace Livrables",
          title: "Audit Sécurité SSO",
          status: "RUNNING",
          currentStepKey: "wf-sec-audit",
          executionMode: "FAST_PATH",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          budgetConsumedUsd: 0.1,
          blackboardSummary: "Analyse OIDC et rotation des clés en revue.",
        },
        {
          runId: "run-deliv-3",
          workspaceId: WS_ID,
          workspaceName: "Espace Livrables",
          title: "Note Cadrage Data",
          status: "DRAFT",
          currentStepKey: "wf-data-draft",
          executionMode: "COACHING",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          budgetConsumedUsd: 0,
          blackboardSummary: "Brouillon initial.",
        },
        {
          runId: "run-other-ws",
          workspaceId: OTHER_WS_ID,
          workspaceName: "Espace Voisin",
          title: "Livrable Hors Espace",
          status: "COMPLETED",
          currentStepKey: "wf-other",
          executionMode: "COACHING",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          budgetConsumedUsd: 0,
          blackboardSummary: "Ne doit pas apparaître ici.",
        },
      ],
    },
    { email: "alice.lead@orcia.test", displayName: "Alice Lead", roles: ["PLATFORM_ADMIN"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "test-jwt-token",
    displayName: "Alice Lead",
    email: "alice.lead@orcia.test",
    roles: ["PLATFORM_ADMIN"],
    activeHat: "PLATFORM_ADMIN",
  });
}

async function mountRoute(initialEntry: string, locale: "fr" | "en") {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialEntry] });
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
  clearLastVisitedWorkspaceId();
  clearSavedActiveScopeId();
});

afterEach(() => {
  cleanup();
});

describe("S2.4 — SpaceDeliverablesRouteView integrated alignment", () => {
  it("renders OrciaIntegratedPageHeader, 4 counted status tabs, search toolbar, 6-column table, and OrciaDialog preview in FR", async () => {
    seedSpaceDeliverables();
    const view = await mountRoute(`/spaces/${WS_ID}/deliverables`, "fr");

    const header = await screen.findByTestId("space-deliverables-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("space-deliverables-header-title").textContent).toBe("Livrables");
    expect(screen.getByTestId("space-deliverables-badge")).toBeDefined();

    // Status tabs with counts scoped to WS_ID (excludes run-other-ws)
    expect(screen.getByTestId("deliverables-status-tab-ALL-count").textContent).toBe("3");
    expect(screen.getByTestId("deliverables-status-tab-VALIDATED-count").textContent).toBe("1");
    expect(screen.getByTestId("deliverables-status-tab-IN_REVIEW-count").textContent).toBe("1");
    expect(screen.getByTestId("deliverables-status-tab-DRAFT-count").textContent).toBe("1");

    const table = screen.getByTestId("workspace-deliverables-list");
    expect(table.querySelectorAll("thead th")).toHaveLength(6);
    expect(screen.queryByTestId("workspace-deliverable-item-run-other-ws")).toBeNull();
    expect(screen.getByTestId("workspace-deliverables-destination").textContent).toContain(
      "orcia://workspaces/espace-livrables/deliverables",
    );

    // Filter status tab
    fireEvent.click(screen.getByTestId("deliverables-status-tab-IN_REVIEW"));
    expect(screen.getByTestId("workspace-deliverable-item-run-deliv-2")).toBeDefined();
    expect(screen.queryByTestId("workspace-deliverable-item-run-deliv-1")).toBeNull();
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "1 livrable affiché",
    );

    // Search + clear
    fireEvent.click(screen.getByTestId("deliverables-status-tab-ALL"));
    fireEvent.change(screen.getByTestId("deliverables-search-input"), {
      target: { value: "Cadrage Data" },
    });
    expect(screen.getByTestId("workspace-deliverable-item-run-deliv-3")).toBeDefined();
    expect(screen.queryByTestId("workspace-deliverable-item-run-deliv-1")).toBeNull();
    fireEvent.click(screen.getByTestId("deliverables-search-clear-btn"));
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "3 livrables affichés",
    );

    // Preview modal
    fireEvent.click(screen.getByTestId("deliverable-preview-btn-run-deliv-1"));
    const dialog = screen.getByTestId("deliverable-preview-dialog");
    expect(dialog.textContent).toContain("Dossier Architecture Plateforme");
    expect(dialog.textContent).toContain("COMPLETED");
    expect(screen.getByTestId("deliverable-preview-cas-uri").textContent).toBe(
      "orcia://workspaces/espace-livrables/artifacts/dossier-architecture-plateforme@v1",
    );
    expect(screen.getByTestId("deliverable-preview-version").textContent).toBe("@v1");
    expect(screen.getByTestId("deliverable-preview-content").textContent).toContain(
      "Architecture validée pour déploiement.",
    );
    fireEvent.click(screen.getByTestId("deliverable-preview-close-btn"));
    expect(screen.queryByTestId("deliverable-preview-dialog")).toBeNull();

    view.unmount();
  });

  it("renders English status tabs, table headers, and filtered counts in EN", async () => {
    seedSpaceDeliverables();
    await createOrciaApiClient({ baseUrl: "" }).updateUserPreferences({ locale: "en" });
    const view = await mountRoute(`/spaces/${WS_ID}/deliverables`, "en");

    await screen.findByTestId("space-deliverables-header");
    expect(screen.getByTestId("space-deliverables-header-title").textContent).toBe("Deliverables");
    expect(screen.getByTestId("deliverables-status-tab-ALL").textContent).toContain("All");
    expect(screen.getByTestId("deliverables-status-tab-VALIDATED").textContent).toContain(
      "Validated",
    );
    expect(screen.getByTestId("deliverables-status-tab-IN_REVIEW").textContent).toContain(
      "In review",
    );
    expect(screen.getByTestId("deliverables-status-tab-DRAFT").textContent).toContain("Drafts");
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "3 deliverables shown",
    );

    view.unmount();
  });
});
