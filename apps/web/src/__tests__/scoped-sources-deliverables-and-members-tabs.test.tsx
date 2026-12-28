// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearLastVisitedWorkspaceId } from "../components/sessionLastVisitedSpace";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";
import { seedVitestConnectorsInitialData } from "./vitestConnectorsMockHandlers";

const WS_ALPHA_ID = "0195f000-0000-7000-8000-000000000283";
const WS_BETA_ID = "0195f000-0000-7000-8000-000000000284";
const TEAM_ID = "0195f000-0000-7000-8000-000000000030";

function seedWorkspacesFor283(options: { readonly withRuns?: boolean } = {}) {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: TEAM_ID,
          name: "Équipe Plateforme",
          slug: "equipe-plateforme",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
          lead_user_id: "alice.lead@orcia.test",
          lead_user_ids: ["alice.lead@orcia.test"],
          member_user_ids: ["bob.dev@orcia.test"],
        },
      ],
      workspaces: [
        {
          workspaceId: WS_ALPHA_ID,
          slug: "mon-labo-alpha",
          name: "Mon Labo Alpha",
          ownerUserId: "alice.lead@orcia.test",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Plateforme",
          visibilityMode: "PRIVATE_USER",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: WS_BETA_ID,
          slug: "espace-beta",
          name: "Espace Beta",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Plateforme",
          visibilityMode: "STANDARD",
          lifecyclePhase: "RUN",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      runs: options.withRuns
        ? [
            {
              runId: "run-283-1",
              workspaceId: WS_ALPHA_ID,
              workspaceName: "Mon Labo Alpha",
              title: "Dossier Architecture Core",
              status: "COMPLETED",
              currentStepKey: "publish",
              executionMode: "COACHING",
              accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
              budgetConsumedUsd: 0.42,
              blackboardSummary: "Livrable validé",
            },
          ]
        : [],
    },
    { email: "alice.lead@orcia.test", displayName: "Alice Lead", roles: ["PLATFORM_ADMIN"] },
  );
  seedVitestConnectorsInitialData({
    datasources: [
      {
        id: "ds-alpha-1",
        workspace_id: WS_ALPHA_ID,
        alias: "Confluence Alpha",
        scheme: "confluence",
        uri: "https://confluence.corp.internal/alpha",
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

describe("Story 28.3 — Scoped PG18 Tab 2 Sources, Tab 3 Deliverables & Tab 5 Members/Settings", () => {
  it("scopes datasources strictly by activeWorkspaceId across dedicated Space Sources route, hides filter pills at 0 sources, and reveals them at >= 1 source", async () => {
    seedWorkspacesFor283({ withRuns: false });
    const view = await mountRoute(`/spaces/${WS_ALPHA_ID}/sources`, "fr");

    // Alpha has 1 scoped source -> shows 5 filter pills & Alpha's source (no 5-tab bar)
    await screen.findByTestId("workspace-sources-table");
    expect(screen.queryByTestId("workspace-five-tabs-strip")).toBeNull();
    expect(screen.getByTestId("space-sources-header-title").textContent).toBe("Sources");
    expect(screen.getByText("Confluence Alpha")).toBeDefined();
    expect(screen.getByTestId("sources-filter-pill-all")).toBeDefined();
    expect(screen.getByTestId("sources-filter-pill-document_kb")).toBeDefined();

    // Switch to Beta (0 sources) via Space Switcher -> filter pills hidden, attach & reconcile buttons stay visible
    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    fireEvent.click(await screen.findByTestId(`space-switcher-option-${WS_BETA_ID}`));
    await screen.findByTestId(`space-route-shell-${WS_BETA_ID}`);

    await waitFor(() => {
      expect(screen.getByTestId("workspace-sources-empty-state")).toBeDefined();
      expect(screen.queryByTestId("sources-filter-pill-all")).toBeNull();
      expect(screen.queryByTestId("sources-filter-pill-source_code")).toBeNull();
    });
    expect(screen.getByTestId("open-attach-source-modal-btn")).toBeDefined();
    expect(screen.getByTestId("workspace-sources-reconcile-btn")).toBeDefined();

    // Attach a source to Beta -> 5 filter pills appear
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));
    await screen.findByTestId("workspace-source-attach-modal");
    fireEvent.change(screen.getByTestId("modal-source-alias-input"), {
      target: { value: "Repo Beta Core" },
    });
    fireEvent.change(screen.getByTestId("modal-source-uri-input"), {
      target: { value: "https://git.corp.internal/beta/core.git" },
    });
    fireEvent.click(screen.getByTestId("modal-source-save-btn"));

    await waitFor(() => {
      expect(screen.getAllByText("Repo Beta Core").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByTestId("sources-filter-pill-all")).toBeDefined();
      expect(screen.getByTestId("sources-filter-pill-source_code")).toBeDefined();
    });

    view.unmount();
  }, 15_000);

  it("renders Deliverables catalog & empty state, persists Personal Space instructions across F5, and works in EN", async () => {
    seedWorkspacesFor283({ withRuns: true });
    const first = await mountRoute(`/spaces/${WS_ALPHA_ID}/deliverables`, "fr");

    const delivPanel = await screen.findByTestId("workspace-deliverables-panel");
    expect(delivPanel.textContent).toContain("Dossier Architecture Core");
    expect(delivPanel.textContent).toContain(
      "orcia://workspaces/mon-labo-alpha/artifacts/dossier-architecture-core@v1",
    );
    expect(delivPanel.textContent).not.toContain(`personal-${WS_ALPHA_ID}`);

    // Space Settings on Personal Space Alpha: hides team roster/visibility, shows personal FinOps notice & PG18 instructions
    fireEvent.click(screen.getByTestId("space-nav-item-settings"));
    await screen.findByTestId("space-settings-route-view");
    expect(screen.queryByTestId("workspace-five-tabs-strip")).toBeNull();
    expect(screen.getByTestId("space-settings-header-title").textContent).toBe("Paramètres");
    expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
    expect(screen.getByTestId("workspace-personal-finops-notice").textContent).toContain("Espace personnel");
    expect(screen.queryByTestId("workspace-members-roster-card")).toBeNull();
    expect(screen.queryByTestId(`workspace-card-visibility-select-${WS_ALPHA_ID}`)).toBeNull();
    expect(screen.queryByTestId("workspace-packs-tab-section")).toBeNull();

    const textarea = screen.getByTestId("workspace-instructions-textarea") as HTMLTextAreaElement;
    await waitFor(() => {
      expect(textarea.value).toContain("S'appuyer sur les documents");
    });

    fireEvent.change(textarea, {
      target: { value: "Respecter le modèle d'architecture Alpha et citer les ADR." },
    });
    fireEvent.click(screen.getByTestId("workspace-instructions-save-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("workspace-instructions-saved-badge").textContent).toContain(
        "Enregistré",
      );
    });

    expect(screen.queryByTestId(`workspace-card-phase-select-${WS_ALPHA_ID}`)).toBeNull();
    expect(screen.queryByTestId(`workspace-phase-badge-${WS_ALPHA_ID}`)).toBeNull();
    expect(screen.queryByTestId(`share-private-workspace-btn-${WS_ALPHA_ID}`)).toBeNull();

    // F5 cold remount survival
    first.unmount();
    cleanup();

    const reloaded = await mountRoute(`/spaces/${WS_ALPHA_ID}/settings`, "fr");
    await waitFor(() => {
      expect(
        (screen.getByTestId("workspace-instructions-textarea") as HTMLTextAreaElement).value,
      ).toBe("Respecter le modèle d'architecture Alpha et citer les ADR.");
      expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
    });
    reloaded.unmount();
    cleanup();

    // English (en) verification on empty Beta workspace
    seedWorkspacesFor283({ withRuns: false });
    await createOrciaApiClient({ baseUrl: "" }).updateUserPreferences({ locale: "en" });
    const enView = await mountRoute(`/spaces/${WS_BETA_ID}/sources`, "en");
    await screen.findByTestId("workspace-sources-empty-state");
    expect(screen.queryByTestId("sources-filter-pill-all")).toBeNull();
    expect(screen.getByTestId("workspace-sources-empty-state").textContent).toContain(
      "No sources connected yet",
    );

    fireEvent.click(screen.getByTestId("space-nav-item-deliverables"));
    expect(await screen.findByTestId("workspace-deliverables-empty-state")).toBeDefined();
    expect(screen.getByTestId("workspace-deliverables-empty-state").textContent).toContain(
      "No deliverable edited directly yet",
    );

    fireEvent.click(screen.getByTestId("space-nav-item-settings"));
    expect((await screen.findByTestId("workspace-instructions-save-btn")).textContent).toContain(
      "Save instructions",
    );
    fireEvent.click(screen.getByTestId("space-settings-tab-members"));
    expect(screen.getByTestId("workspace-member-lead-alice.lead@orcia.test")).toBeDefined();
    expect(screen.getByTestId("workspace-member-item-bob.dev@orcia.test")).toBeDefined();
    enView.unmount();
  }, 15_000);
});
