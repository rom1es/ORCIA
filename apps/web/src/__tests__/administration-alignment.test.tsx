import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { VALID_SETTINGS_TABS } from "../routes/settings";
import {
  ALL_SETTINGS_TABS,
  resetAuthSessionStore,
  useAuthSessionStore,
} from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";
import { seedVitestConnectorsInitialData } from "./vitestConnectorsMockHandlers";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  clearPlatformSetupStorage();
  resetAuthSessionStore();
  resetVitestApiBackend();
});

async function mountAdmin(initialPath = "/admin") {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  render(
    <QueryClientProvider client={queryClient}>
      <I18nProvider initialLocale="fr">
        <RouterProvider router={router} />
      </I18nProvider>
    </QueryClientProvider>,
  );
  return { router };
}

describe("S4.5 — Platform Administration (/admin) UI alignment", () => {
  it("E04-REQ-07a: renders OrciaIntegratedPageHeader with shield icon, role badge, exact 5-tab order, and conditional search toolbars", async () => {
    expect(VALID_SETTINGS_TABS).toEqual([
      "iam",
      "authentication",
      "models",
      "connectors",
      "packs",
    ]);
    expect(ALL_SETTINGS_TABS).toEqual(VALID_SETTINGS_TABS);

    seedVitestPlatformSetupState(
      {
        org_units: [
          {
            id: "bu-ops",
            name: "Direction Ops",
            slug: "dir-ops",
            level: "BU",
            parentId: "scope-global",
          },
        ],
      },
      { email: "admin@orcia.test", displayName: "Alice Admin", roles: ["PLATFORM_ADMIN"] },
    );
    seedVitestConnectorsInitialData({
      connectors: [
        {
          id: "conn-gitlab",
          connector_kind: "GITLAB",
          name: "GitLab Interne",
          base_url: "https://gitlab.interne",
          auth_mode: "SSH_DEPLOY_KEY",
          enabled: true,
          admin_secret_status: { configured: false, fingerprint: null, updated_at_iso: null },
          created_at_iso: "2026-12-01T10:00:00Z",
          updated_at_iso: "2026-12-01T10:00:00Z",
        },
        {
          id: "conn-jira",
          connector_kind: "JIRA",
          name: "Jira Cloud",
          base_url: "https://jira.interne",
          auth_mode: "PERSONAL_ACCESS_TOKEN",
          enabled: true,
          admin_secret_status: {
            configured: true,
            fingerprint: "sha256:jira1",
            updated_at_iso: null,
          },
          created_at_iso: "2026-12-01T10:00:00Z",
          updated_at_iso: "2026-12-01T10:00:00Z",
        },
      ],
    });
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "admin@orcia.test",
      displayName: "Alice Admin",
      roles: ["PLATFORM_ADMIN"],
      activeHat: "PLATFORM_ADMIN",
    });

    await mountAdmin("/admin");

    const header = await screen.findByTestId("settings-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    const badge = screen.getByTestId("settings-admin-badge");
    expect(badge.textContent).toBe("Administrateur");

    // Verify exact DOM tab order
    const tablist = screen.getByTestId("settings-domain-tabs");
    const orderedIds = Array.from(tablist.querySelectorAll('[role="tab"]')).map((el) =>
      el.getAttribute("data-testid"),
    );
    expect(orderedIds).toEqual([
      "settings-tab-iam",
      "settings-tab-authentication",
      "settings-tab-models",
      "settings-tab-connectors",
      "settings-tab-packs",
    ]);

    // IAM tab shows search toolbar + dense table + icon-only actions
    expect(screen.getByTestId("settings-search-toolbar")).toBeDefined();
    const accountRow = await screen.findByTestId("iam-account-row-acc-1");
    expect(accountRow.tagName.toLowerCase()).toBe("tr");
    expect(screen.getByTestId("iam-accounts-table")).toBeDefined();

    const resetBtn = screen.getByTestId("iam-reset-password-account-btn-acc-1");
    const editBtn = screen.getByTestId("iam-edit-account-btn-acc-1");
    const deleteBtn = screen.getByTestId("iam-delete-account-btn-acc-1");
    expect(resetBtn.getAttribute("aria-label")).toContain("Alice Admin");
    expect(editBtn.getAttribute("aria-label")).toContain("Alice Admin");
    expect(deleteBtn.getAttribute("aria-label")).toContain("Alice Admin");
    expect(deleteBtn.className).toContain("orcia-ds-btn-danger");

    // Search filters IAM table and clear restores it
    const iamSearch = screen.getByTestId("settings-search-input") as HTMLInputElement;
    fireEvent.change(iamSearch, { target: { value: "introuvable-xyz" } });
    expect(screen.getByTestId("iam-accounts-no-search-results")).toBeDefined();
    expect(screen.getByTestId("settings-search-count").textContent).toContain("0");
    fireEvent.click(screen.getByTestId("settings-search-clear-btn"));
    expect(iamSearch.value).toBe("");
    expect(screen.getByTestId("iam-account-row-acc-1")).toBeDefined();

    // Authentication and Models tabs hide search toolbar
    fireEvent.click(screen.getByTestId("settings-tab-authentication"));
    expect(screen.queryByTestId("settings-search-toolbar")).toBeNull();
    fireEvent.click(screen.getByTestId("settings-tab-models"));
    expect(screen.queryByTestId("settings-search-toolbar")).toBeNull();

    // Connectors tab shows search toolbar, dense table, StatusBadge fingerprint, and filters rows
    fireEvent.click(screen.getByTestId("settings-tab-connectors"));
    expect(screen.getByTestId("settings-search-toolbar")).toBeDefined();
    const jiraRow = await screen.findByTestId("enterprise-connector-row-conn-jira");
    expect(jiraRow.tagName.toLowerCase()).toBe("tr");
    expect(screen.getByTestId("enterprise-connector-row-conn-gitlab")).toBeDefined();
    expect(screen.getByTestId("connector-secret-badge-conn-jira").textContent).toContain(
      "sha256:jira1",
    );
    const delConnBtn = screen.getByTestId("delete-connector-btn-conn-jira");
    expect(delConnBtn.className).toContain("orcia-ds-btn-danger");
    expect(delConnBtn.getAttribute("aria-label")).toContain("Jira Cloud");

    fireEvent.change(screen.getByTestId("settings-search-input"), {
      target: { value: "gitlab" },
    });
    expect(screen.getByTestId("enterprise-connector-row-conn-gitlab")).toBeDefined();
    expect(screen.queryByTestId("enterprise-connector-row-conn-jira")).toBeNull();
    expect(screen.getByTestId("settings-search-count").textContent).toContain("1");

    // Switching to Packs resets search query and filters Packs table
    fireEvent.click(screen.getByTestId("settings-tab-packs"));
    const packsSearch = screen.getByTestId("settings-search-input") as HTMLInputElement;
    expect(packsSearch.value).toBe("");
    const sdlcRow = await screen.findByTestId("installed-pack-card-orcia-pack-sdlc");
    expect(sdlcRow.tagName.toLowerCase()).toBe("tr");
    expect(screen.getByTestId("installed-pack-card-orcia-pack-builder")).toBeDefined();

    fireEvent.change(packsSearch, { target: { value: "sdlc" } });
    expect(screen.getByTestId("installed-pack-card-orcia-pack-sdlc")).toBeDefined();
    expect(screen.queryByTestId("installed-pack-card-orcia-pack-builder")).toBeNull();
    expect(screen.getByTestId("settings-search-count").textContent).toContain("1");
  });

  it("E04-REQ-07b: keeps SecOps drawer toggle, collapsible Packs sub-sections defaulting expanded, and Tier-2 SHA-256 governance", async () => {
    seedVitestPlatformSetupState(
      {},
      { email: "admin@orcia.test", displayName: "Alice Admin", roles: ["PLATFORM_ADMIN", "SECOPS"] },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "admin@orcia.test",
      displayName: "Alice Admin",
      roles: ["PLATFORM_ADMIN", "SECOPS"],
      activeHat: "PLATFORM_ADMIN",
    });

    await mountAdmin("/admin?tab=packs");

    // All three sub-sections default expanded so existing smoke/E2E assertions pass
    const regToggle = await screen.findByTestId("settings-packs-registry-toggle");
    const tier2Toggle = screen.getByTestId("settings-packs-tier2-toggle");
    const explorerToggle = screen.getByTestId("settings-packs-catalog-explorer-toggle");
    expect(regToggle.getAttribute("aria-expanded")).toBe("true");
    expect(tier2Toggle.getAttribute("aria-expanded")).toBe("true");
    expect(explorerToggle.getAttribute("aria-expanded")).toBe("true");
    expect(screen.getByTestId("packs-registry-v2-page")).toBeDefined();
    expect(screen.getByTestId("tier2-plugin-governance-panel")).toBeDefined();
    expect(screen.getByTestId("catalog-explorer-panel")).toBeDefined();

    // Collapsing and re-expanding toggles content cleanly
    fireEvent.click(regToggle);
    expect(regToggle.getAttribute("aria-expanded")).toBe("false");
    expect(screen.queryByTestId("packs-registry-v2-page")).toBeNull();
    fireEvent.click(regToggle);
    expect(regToggle.getAttribute("aria-expanded")).toBe("true");
    expect(screen.getByTestId("packs-registry-v2-page")).toBeDefined();

    fireEvent.click(tier2Toggle);
    expect(tier2Toggle.getAttribute("aria-expanded")).toBe("false");
    expect(screen.queryByTestId("tier2-plugin-governance-panel")).toBeNull();
    fireEvent.click(tier2Toggle);
    expect(screen.getByTestId("tier2-digest-input")).toBeDefined();

    fireEvent.click(explorerToggle);
    expect(explorerToggle.getAttribute("aria-expanded")).toBe("false");
    expect(screen.queryByTestId("catalog-explorer-panel")).toBeNull();
    fireEvent.click(explorerToggle);
    expect(screen.getByTestId("catalog-explorer-panel")).toBeDefined();

    // SecOps drawer on IAM tab remains functional
    fireEvent.click(screen.getByTestId("settings-tab-iam"));
    const secopsToggle = await screen.findByTestId("iam-secops-drawer-toggle");
    expect(secopsToggle.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(secopsToggle);
    await waitFor(() => {
      expect(screen.getByTestId("iam-secops-drawer-body")).toBeDefined();
    });
  });

  it("preserves SecOps badge and restricted tab access", async () => {
    seedVitestPlatformSetupState(
      {},
      { email: "secops@orcia.test", displayName: "SecOps", roles: ["SECOPS"] },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "secops@orcia.test",
      displayName: "SecOps",
      roles: ["SECOPS"],
      activeHat: "SECOPS",
    });

    await mountAdmin("/admin");
    expect((await screen.findByTestId("settings-admin-badge")).textContent).toBe("SecOps");
    expect(screen.getByTestId("settings-tab-iam")).toBeDefined();
    expect(screen.getByTestId("settings-tab-connectors")).toBeDefined();
    expect(screen.queryByTestId("settings-tab-authentication")).toBeNull();
    expect(screen.queryByTestId("settings-tab-models")).toBeNull();
    expect(screen.queryByTestId("settings-tab-packs")).toBeNull();

    cleanup();
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "contrib@orcia.test",
      displayName: "Contrib",
      roles: ["CONTRIBUTOR"],
      activeHat: "CONTRIBUTOR",
    });
    await mountAdmin("/admin");
    expect((await screen.findByTestId("settings-admin-badge")).textContent).toBe("Accès restreint");
    expect(screen.queryByTestId("settings-search-toolbar")).toBeNull();
  });
});
