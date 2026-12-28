// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import {
  clearPlatformSetupStorage,
  EMPTY_PLATFORM_SETUP_STATE,
  writeCachedPlatformAdmin,
  writeCachedPlatformSetupState,
} from "../components/platformSetupStorageHelpers";
import { WorkspaceSourcesColdStartBanner } from "../features/workspaces/sources/WorkspaceSourcesColdStartBanner";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend } from "./vitest.setup";
import {
  resetVitestConnectorsMockState,
  seedVitestConnectorsInitialData,
} from "./vitestConnectorsMockHandlers";

const WS_ID = "ws-s2-3-sources";
const WS_EMPTY_ID = "ws-s2-3-empty";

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

function seedS23Fixture(roles: readonly string[] = ["TEAM_LEAD"]) {
  useAuthSessionStore.getState().setAuthSession({
    email: "lead.s23@orcia.test",
    roles: [...roles],
    activeHat: roles[0] ?? "CONTRIBUTOR",
  });
  writeCachedPlatformAdmin({
    email: "lead.s23@orcia.test",
    displayName: "Lead S2.3",
    role: roles[0] ?? "CONTRIBUTOR",
  });
  writeCachedPlatformSetupState({
    ...EMPTY_PLATFORM_SETUP_STATE,
    workspaces: [
      {
        workspaceId: WS_ID,
        name: "Espace Sources S2.3",
        ownerOrgUnitName: "Core Platform",
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        suggestedWorkflows: [],
        finopsCostUsd: 42,
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
      },
      {
        workspaceId: WS_EMPTY_ID,
        name: "Espace Vide S2.3",
        ownerOrgUnitName: "Core Platform",
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        suggestedWorkflows: [],
        finopsCostUsd: 0,
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
      },
    ],
    orgUnits: [
      {
        id: "ou-core-s23",
        name: "Core Platform",
        slug: "core-platform",
        level: "TEAM",
        parentId: "",
        billingEnabled: true,
      },
    ],
  });

  const now = new Date().toISOString();
  seedVitestConnectorsInitialData({
    connectors: [
      {
        id: "conn-github-s23",
        connector_kind: "GITHUB",
        name: "GitHub Enterprise",
        base_url: "https://github.corp.internal",
        auth_mode: "SERVICE_SECRET",
        enabled: true,
        admin_secret_status: {
          configured: true,
          fingerprint: "sha256:abcdef12",
          updated_at_iso: now,
        },
        created_at_iso: now,
        updated_at_iso: now,
      },
    ],
    datasources: [
      {
        id: "ds-doc-1",
        workspace_id: WS_ID,
        alias: "Confluence Specs",
        scheme: "confluence",
        uri: "https://confluence.corp.internal/specs",
        connector_id: null,
        sync_identity_mode: "SERVICE_ACCOUNT",
        service_account_id: null,
        referent_user_id: null,
        source_nature: "DOCUMENT_KB",
        sync_mode: "POLLING_24H",
        target_scope: "SPECS",
        target_ref: null,
        codegraph_enabled: false,
        codegraph_status: "DISABLED",
        freshness_status: "SYNCED",
        created_at_iso: now,
      },
      {
        id: "ds-code-1",
        workspace_id: WS_ID,
        alias: "repo-payments-api",
        scheme: "git",
        uri: "git@github.corp.internal:org/payments-api.git",
        connector_id: "conn-github-s23",
        sync_identity_mode: "TEAM_REFERENT_USER",
        service_account_id: null,
        referent_user_id: "former.lead@orcia.test",
        source_nature: "SOURCE_CODE",
        sync_mode: "WEBHOOK_PUSH",
        target_scope: "services/payments",
        target_ref: "main",
        codegraph_enabled: true,
        codegraph_status: "PAUSED_REFERENT_RENEWAL_REQUIRED",
        freshness_status: "STALE",
        created_at_iso: now,
      },
      {
        id: "ds-tracker-1",
        workspace_id: WS_ID,
        alias: "Jira Checkout",
        scheme: "jira",
        uri: "https://jira.corp.internal/browse/CHK",
        connector_id: null,
        sync_identity_mode: "SERVICE_ACCOUNT",
        service_account_id: null,
        referent_user_id: null,
        source_nature: "WORK_TRACKER",
        sync_mode: "POLLING_24H",
        target_scope: "CHK",
        target_ref: null,
        codegraph_enabled: false,
        codegraph_status: "DISABLED",
        freshness_status: "SYNCED",
        created_at_iso: now,
      },
    ],
  });
}

describe("Story S2.3 — Space Sources integrated header, nature tabs, search toolbar & icon actions", () => {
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

  it("renders OrciaIntegratedPageHeader with lifted CTAs, counted underline nature tabs, search toolbar, and 32x32 icon actions", async () => {
    seedS23Fixture(["TEAM_LEAD"]);
    await renderAppAtRoute(`/spaces/${WS_ID}/sources`);

    const header = await screen.findByTestId("space-sources-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("space-sources-header-title").textContent).toBe("Sources");
    expect(screen.queryByTestId("space-sources-badge")).toBeNull();

    // Refresh & Attach CTAs live inside header actions region
    const actionsRegion = screen.getByTestId("space-sources-header-actions");
    expect(actionsRegion.contains(screen.getByTestId("workspace-sources-reconcile-btn"))).toBe(true);
    expect(actionsRegion.contains(screen.getByTestId("open-attach-source-modal-btn"))).toBe(true);

    // Counted underline nature tabs live inside header tier2 region
    await screen.findByTestId("workspace-sources-table");
    const tier2 = screen.getByTestId("space-sources-header-tier2");
    const tabAll = screen.getByTestId("sources-filter-pill-all");
    const tabCode = screen.getByTestId("sources-filter-pill-source_code");
    expect(tier2.contains(tabAll)).toBe(true);
    expect(tabAll.getAttribute("role")).toBe("tab");
    expect(screen.getByTestId("sources-filter-count-all").textContent).toBe("3");
    expect(screen.getByTestId("sources-filter-count-document_kb").textContent).toBe("1");
    expect(screen.getByTestId("sources-filter-count-work_tracker").textContent).toBe("1");
    expect(screen.getByTestId("sources-filter-count-source_code").textContent).toBe("1");
    expect(screen.getByTestId("sources-filter-count-relational_schema").textContent).toBe("0");

    // PluginRuntimeTierBadges preserved
    expect(screen.getByTestId("space-sources-plugin-tier-badges")).toBeDefined();

    // Search toolbar filters rows and clears cleanly
    expect(screen.getByTestId("sources-filtered-count").textContent).toContain("3");
    const searchInput = screen.getByTestId("sources-search-input");
    fireEvent.change(searchInput, { target: { value: "payments" } });
    await waitFor(() => {
      expect(screen.getByTestId("sources-filtered-count").textContent).toContain("1");
      expect(screen.getByText("repo-payments-api")).toBeDefined();
      expect(screen.queryByText("Confluence Specs")).toBeNull();
    });
    fireEvent.click(screen.getByTestId("sources-search-clear-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("sources-filtered-count").textContent).toContain("3");
      expect(screen.getByText("Confluence Specs")).toBeDefined();
    });

    // Nature tab click filters rows
    fireEvent.click(tabCode);
    await waitFor(() => {
      expect(screen.getByTestId("sources-filtered-count").textContent).toContain("1");
      expect(screen.getByText("repo-payments-api")).toBeDefined();
      expect(screen.queryByText("Jira Checkout")).toBeNull();
    });

    // Icon-only 32x32 row actions with accessible labels
    const syncBtn = screen.getByTestId("sync-datasource-btn-ds-code-1");
    const editBtn = screen.getByTestId("edit-datasource-btn-ds-code-1");
    const deleteBtn = screen.getByTestId("delete-datasource-btn-ds-code-1");
    for (const btn of [syncBtn, editBtn, deleteBtn]) {
      expect(btn.className).toContain("w-8");
      expect(btn.className).toContain("h-8");
      expect(btn.getAttribute("aria-label")).toBeTruthy();
      expect(btn.querySelector("svg")).not.toBeNull();
    }

    // Cold-start banner uses tokens (zero raw rgba) and opens PASSTHROUGH_SOURCES settings tab
    const banner = screen.getByTestId("rag-passthrough-cold-start-banner");
    expect(banner.getAttribute("style") ?? "").not.toContain("rgba(");
    fireEvent.click(screen.getByTestId("open-my-account-passthrough-cta"));
    await waitFor(() => {
      expect(useAuthSessionStore.getState().userSettingsModalOpen).toBe(true);
      expect(useAuthSessionStore.getState().userSettingsModalInitialTab).toBe("PASSTHROUGH_SOURCES");
    });

    // Paused badge uses token-backed StatusBadge (zero raw rgba)
    const pausedBadge = screen.getByTestId("rag-sync-paused-badge-ds-code-1");
    expect(pausedBadge.getAttribute("style") ?? "").not.toContain("rgba(");
    expect(screen.getByTestId("renew-referent-btn-ds-code-1")).toBeDefined();
  });

  it("hides nature tabs when workspace has zero sources while keeping header CTAs visible", async () => {
    seedS23Fixture(["TEAM_LEAD"]);
    await renderAppAtRoute(`/spaces/${WS_EMPTY_ID}/sources`);

    await screen.findByTestId("workspace-sources-empty-state");
    expect(screen.queryByTestId("sources-filter-pill-all")).toBeNull();
    expect(screen.getByTestId("workspace-sources-reconcile-btn")).toBeDefined();
    expect(screen.getByTestId("open-attach-source-modal-btn")).toBeDefined();
  });

  it("renders WorkspaceSourcesColdStartBanner with zero raw rgba literals", () => {
    const { container } = render(
      <I18nProvider initialLocale="fr">
        <WorkspaceSourcesColdStartBanner
          bannerText="Attribution nominative active"
          ctaLabel="Mon Compte"
          onOpenMyAccount={() => {}}
        />
      </I18nProvider>,
    );
    expect(container.innerHTML).not.toContain("rgba(");
    expect(container.innerHTML).toContain("--color-badge-cobalt-bg");
  });

  it("preserves full attach modal (SSH key, Probe Git, webhook HMAC) and lead-gated GitNexus switch", async () => {
    seedS23Fixture(["CONTRIBUTOR"]);
    await renderAppAtRoute(`/spaces/${WS_ID}/sources`);

    await screen.findByTestId("workspace-sources-table");
    const toggle = screen.getByTestId("gitnexus-toggle-ds-code-1") as HTMLButtonElement;
    expect(toggle.disabled).toBe(true);

    // Open attach modal & switch to SOURCE_CODE + WEBHOOK_PUSH to verify SSH/Probe/HMAC preserved
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));
    await screen.findByTestId("workspace-source-attach-modal");
    fireEvent.change(screen.getByTestId("modal-source-nature-select"), {
      target: { value: "SOURCE_CODE" },
    });
    fireEvent.change(screen.getByTestId("modal-source-uri-input"), {
      target: { value: "git@github.corp.internal:org/new-service.git" },
    });
    fireEvent.change(screen.getByTestId("modal-source-sync-mode-select"), {
      target: { value: "WEBHOOK_PUSH" },
    });

    await waitFor(() => {
      expect(screen.getByTestId("modal-git-access-mode-ssh")).toBeDefined();
      expect(screen.getByTestId("modal-git-probe-btn")).toBeDefined();
      expect(screen.getByTestId("modal-webhook-push-guidance")).toBeDefined();
    });
  });
});
